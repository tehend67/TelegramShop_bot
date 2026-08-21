from aiogram import Dispatcher
from bot.handlers import router as main_router


def register_all_routers(dp: Dispatcher):
    dp.include_router(main_router)
