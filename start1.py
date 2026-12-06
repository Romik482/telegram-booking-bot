import asyncio
import logging
from aiogram import Bot, Dispatcher
from bot.config import Settings

# Импортируем собранный роутер админки из папки
from bot.handlers.admin import admin_router
# Импортируем клиентский роутер
from bot.handlers import start

settings = Settings()

async def main():
    bot = Bot(token=settings.bot.token.get_secret_value())
    dp = Dispatcher()

    # Подключаем роутеры
    dp.include_router(admin_router)
    dp.include_router(start.router) # Тот самый клиентский start.py

    logging.basicConfig(level=logging.INFO)
    print("Бот запущен!")

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())