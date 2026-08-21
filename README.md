<div align="center">

# 🪙 TelegramShop_bot

**Telegram-бот для продажи виртуальной валюты OAY**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![aiogram](https://img.shields.io/badge/aiogram-3.13.1-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)](https://aiogram.dev)
[![SQLite](https://img.shields.io/badge/SQLite-aiosqlite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

</div>

---

## 📖 О проекте

**TelegramShop_bot** — полнофункциональный Telegram-магазин виртуальной валюты **OAY**.  
Бот поддерживает покупку валюты, несколько способов оплаты, систему отзывов, возврат средств через модерацию и историю покупок — всё в рамках удобного inline-интерфейса.

> **1 OAY = 3 ₽ | 2 ₴ | ~0.033 $**

---

## ✨ Возможности

| Функция | Описание |
|---|---|
| 🛒 **Покупка OAY** | Ввод количества → выбор способа оплаты → подтверждение |
| 💸 **Возврат средств** | Подача заявки с реквизитами → модерация → ручное завершение |
| 🆘 **Поддержка** | Кнопка-ссылка на GitHub страницу поддержки |
| ⭐ **Отзывы** | Написать / редактировать / просматривать отзывы с пагинацией |
| 📋 **История покупок** | Постраничный список всех покупок пользователя |
| 🗑 **Сброс покупок** | Скрыть старые покупки и начать историю заново |
| 🔐 **Панель админа** | Уведомления о заявках + кнопки «Завершить» / «Отклонить» возврат |

---

## 💳 Способы оплаты

```
₿  Crypto           →  сумма в USDT + адрес кошелька
💳  Банковская карта →  сумма в ₽    + номер карты
🌐  Международные    →  сумма в $    + номер карты
```

> ⚠️ Оплата реализована как **интерфейсный каркас** — легко подключить реальный платёжный API (CryptoBot, Stripe и т.д.)

---

## 🗂 Структура проекта

```
TelegramShop_bot/
│
├── main.py              ← Запуск бота + auto-reconnect loop
├── config.py            ← Токен, Admin ID, курсы OAY, реквизиты
├── requirements.txt
│
└── bot/
    ├── __init__.py
    ├── db.py            ← SQLite (aiosqlite) + JSON отзывы (aiofiles)
    ├── keyboards.py     ← Все inline-клавиатуры
    ├── handlers.py      ← FSM + все хэндлеры команд и callback
    └── router.py        ← Регистрация роутеров
```

---

## ⚙️ Технологии

| Библиотека | Версия | Назначение |
|---|---|---|
| [aiogram](https://github.com/aiogramm/aiogram) | 3.13.1 | Async Telegram Bot Framework |
| [aiosqlite](https://github.com/omnilib/aiosqlite) | 0.20.0 | Асинхронная работа с SQLite |
| [aiofiles](https://github.com/Tinche/aiofiles) | 23.2.1 | Async чтение/запись файлов (отзывы) |
| [httpx](https://www.python-httpx.org) | 0.27.0 | HTTP-клиент для внешних запросов |

---

## 🗄 База данных

### `users` — пользователи
| Поле | Тип | Описание |
|---|---|---|
| `id` | INTEGER PK | Telegram ID |
| `nickname` | TEXT | Полное имя |
| `username` | TEXT | @username |
| `joined_at` | DATETIME | Дата первого входа |

### `purchases` — покупки
| Поле | Тип | Описание |
|---|---|---|
| `purchase_id` | INTEGER PK AI | ID покупки |
| `user_id` | INTEGER | Telegram ID покупателя |
| `amount_oay` | REAL | Количество OAY |
| `price_rub` | REAL | Цена в рублях |
| `payment_method` | TEXT | Способ оплаты |
| `purchased_at` | DATETIME | Время покупки |
| `visible` | INTEGER | 1 = активна, 0 = сброшена |

### `refund_requests` — заявки на возврат
| Поле | Тип | Описание |
|---|---|---|
| `request_id` | INTEGER PK AI | ID заявки |
| `user_id` | INTEGER | Telegram ID |
| `purchase_id` | INTEGER | ID покупки |
| `card_or_wallet` | TEXT | Реквизиты для возврата |
| `status` | TEXT | `pending` / `done` / `rejected` |
| `created_at` | DATETIME | Дата создания |

### `reviews.json` — отзывы
Хранятся в JSON-файле, загружаются в ОЗУ при старте для быстрого доступа.

---

## 🚀 Установка и запуск

### 1. Клонировать репозиторий

```bash
git clone https://github.com/tehend67/TelegramShop_bot.git
cd TelegramShop_bot
```

### 2. Установить зависимости

```bash
pip install -r requirements.txt
```

### 3. Настроить конфиг

Откройте `config.py` и заполните:

```python
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"   # Получить у @BotFather
ADMIN_ID  = 123456789               # Ваш Telegram ID
```

### 4. Запустить

```bash
python main.py
```

> База данных `data/shop.db` и файл `data/reviews.json` создаются **автоматически** при первом запуске.

---

## 🎮 Демо

```
/start
┌─────────────────────────────────┐
│  👋 Добро пожаловать в OAY Shop │
│  💎 Купите виртуальную валюту   │
│         OAY прямо сейчас!       │
├──────────────┬──────────────────┤
│  🛒 Купить   │ 💸 Вернуть средства│
├──────────────┼──────────────────┤
│ 🆘 Поддержка │  ⭐ Оставить отзыв │
├──────────────┼──────────────────┤
│ 📋 Покупки   │ 🗑 Сбросить список │
└──────────────┴──────────────────┘

[Купить] → Введите количество OAY: 50
┌────────────────────────────────────┐
│ 🪙 50 OAY = 150 ₽ | 100 ₴ | 1.65$ │
│  ₿ Crypto                          │
│  💳 Банковская карта               │
│  🌐 Международные карты            │
└────────────────────────────────────┘

[Crypto] → 
┌──────────────────────────────────────────┐
│ 💰 Сумма: 1.6500 USDT                    │
│ 📦 Кошелёк: TYourCryptoWalletAddress...  │
│                                          │
│         ✅ Подтвердить покупку           │
└──────────────────────────────────────────┘

✅ Покупка успешно оформлена! #42
```

---

## 🔐 Права администратора

При подаче заявки на возврат администратор получает уведомление:

```
🔔 Заявка на возврат #7

👤 Пользователь: 123456789 (@username)
🆔 Покупка: #42
🪙 Количество OAY: 50.0
💰 Цена: 150.00 ₽
💳 Способ оплаты: crypto
🏦 Реквизиты: TUserWalletAddress...

[ ✅ Завершить возврат ]  [ ❌ Отклонить ]
```

После нажатия **«Завершить»** — OAY списывается у пользователя, ему приходит уведомление.

---

## ♻️ Надёжность

- **Auto-reconnect** — при потере интернета бот ждёт 10 секунд и переподключается
- **MemoryStorage** — FSM-состояния хранятся в ОЗУ (быстро, без лишней нагрузки на диск)
- **Индексы БД** — на все ключевые поля для быстрого поиска
- **Async everywhere** — все операции с БД и файлами полностью асинхронные

---

## 📄 Лицензия

Распространяется под лицензией **MIT**. Подробнее см. [LICENSE](LICENSE).

---

<div align="center">

Сделано с ❤️ by [tehend67](https://github.com/tehend67)

</div>
