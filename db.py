import aiosqlite
import aiofiles
import json
import asyncio
from datetime import datetime
from pathlib import Path

DB_PATH = Path("data/shop.db")
REVIEWS_PATH = Path("data/reviews.json")

_reviews_cache: list[dict] = []
_reviews_lock = asyncio.Lock()


async def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    REVIEWS_PATH.parent.mkdir(exist_ok=True)

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                nickname TEXT,
                username TEXT,
                joined_at DATETIME
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_users_id ON users(id)")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS purchases (
                purchase_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount_oay REAL NOT NULL,
                price_rub REAL NOT NULL,
                payment_method TEXT NOT NULL,
                purchased_at DATETIME NOT NULL,
                visible INTEGER DEFAULT 1
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_purchases_user ON purchases(user_id)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_purchases_id ON purchases(purchase_id)")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS refund_requests (
                request_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                purchase_id INTEGER NOT NULL,
                card_or_wallet TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at DATETIME NOT NULL
            )
        """)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_refunds_id ON refund_requests(request_id)")
        await db.commit()

    if not REVIEWS_PATH.exists():
        async with aiofiles.open(REVIEWS_PATH, "w", encoding="utf-8") as f:
            await f.write("[]")

    async with aiofiles.open(REVIEWS_PATH, "r", encoding="utf-8") as f:
        content = await f.read()
    global _reviews_cache
    _reviews_cache = json.loads(content)


async def _flush_reviews():
    async with aiofiles.open(REVIEWS_PATH, "w", encoding="utf-8") as f:
        await f.write(json.dumps(_reviews_cache, ensure_ascii=False, indent=2))


async def save_user(user_id: int, nickname: str, username: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (id, nickname, username, joined_at) VALUES (?, ?, ?, ?)",
            (user_id, nickname, username, datetime.now().isoformat())
        )
        await db.commit()


async def add_purchase(user_id: int, amount_oay: float, price_rub: float, method: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO purchases (user_id, amount_oay, price_rub, payment_method, purchased_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, amount_oay, price_rub, method, datetime.now().isoformat())
        )
        await db.commit()
        return cur.lastrowid


async def get_purchases(user_id: int) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM purchases WHERE user_id=? AND visible=1 ORDER BY purchased_at DESC",
            (user_id,)
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def reset_purchases(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE purchases SET visible=0 WHERE user_id=?", (user_id,))
        await db.commit()


async def get_oay_balance(user_id: int) -> float:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COALESCE(SUM(amount_oay), 0) FROM purchases WHERE user_id=? AND visible=1",
            (user_id,)
        ) as cur:
            row = await cur.fetchone()
    return row[0] if row else 0.0


async def create_refund(user_id: int, purchase_id: int, card_or_wallet: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO refund_requests (user_id, purchase_id, card_or_wallet, created_at) VALUES (?, ?, ?, ?)",
            (user_id, purchase_id, card_or_wallet, datetime.now().isoformat())
        )
        await db.commit()
        return cur.lastrowid


async def complete_refund(request_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        row = await (await db.execute(
            "SELECT user_id, purchase_id FROM refund_requests WHERE request_id=?", (request_id,)
        )).fetchone()
        if row:
            user_id, purchase_id = row
            await db.execute("UPDATE refund_requests SET status='done' WHERE request_id=?", (request_id,))
            await db.execute("UPDATE purchases SET visible=0 WHERE purchase_id=? AND user_id=?", (purchase_id, user_id))
            await db.commit()
        return row


async def get_refund_info(request_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT r.*, p.amount_oay, p.price_rub, p.payment_method
               FROM refund_requests r JOIN purchases p ON r.purchase_id=p.purchase_id
               WHERE r.request_id=?""",
            (request_id,)
        ) as cur:
            row = await cur.fetchone()
    return dict(row) if row else None


def get_all_reviews() -> list[dict]:
    return list(_reviews_cache)


def get_user_reviews(user_id: int) -> list[dict]:
    return [r for r in _reviews_cache if r["user_id"] == user_id]


async def add_review(user_id: int, username: str, text: str) -> int:
    async with _reviews_lock:
        new_id = (max((r["id"] for r in _reviews_cache), default=0)) + 1
        _reviews_cache.append({
            "id": new_id,
            "user_id": user_id,
            "username": username or str(user_id),
            "text": text,
            "created_at": datetime.now().isoformat()
        })
        await _flush_reviews()
        return new_id


async def update_review(review_id: int, text: str):
    async with _reviews_lock:
        for r in _reviews_cache:
            if r["id"] == review_id:
                r["text"] = text
                r["created_at"] = datetime.now().isoformat()
                break
        await _flush_reviews()


async def delete_review(review_id: int):
    async with _reviews_lock:
        _reviews_cache[:] = [r for r in _reviews_cache if r["id"] != review_id]
        await _flush_reviews()
