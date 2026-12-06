from aiogram import Router, types, F  # F теперь наверху!
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from bot.config import Settings

router = Router(name="admin")
settings = Settings()

# Вспомогательная функция, чтобы не дублировать код кнопок
def get_main_menu_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="🛠 Управление услугами", callback_data="admin_services_menu")
    builder.button(text="📋 Посмотреть записи", callback_data="admin_view_bookings")
    builder.button(text="🗓 Расписание", callback_data="admin_schedule")
    builder.adjust(1)
    return builder.as_markup()

@router.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id not in settings.bot.admin_ids:
        await message.answer("⛔ У вас нет доступа к админ-панели.")
        return

    await message.answer(
        "Добро пожаловать в админ-панель! Выберите действие:",
        reply_markup=get_main_menu_keyboard()  # Используем функцию
    )

@router.callback_query(F.data == "admin_main_menu")
async def back_to_main_menu(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "Добро пожаловать в админ-панель! Выберите действие:",
        reply_markup=get_main_menu_keyboard()  # Используем функцию
    )
    await callback.answer()