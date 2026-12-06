from datetime import date, timedelta
from aiogram import Router, types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
from aiogram.exceptions import TelegramBadRequest
from bot.database import get_session, Booking, User, Service

router = Router(name="admin_bookings")


@router.callback_query(F.data == "admin_view_bookings")
async def bookings_menu(callback: types.CallbackQuery):
    builder = InlineKeyboardBuilder()
    builder.button(text="📅 На сегодня", callback_data="bookings_today")
    builder.button(text="📅 На завтра", callback_data="bookings_tomorrow")
    builder.button(text="📋 Все записи", callback_data="bookings_all")
    builder.button(text="🔙 Назад", callback_data="admin_main_menu")
    builder.adjust(1)

    try:
        await callback.message.edit_text(
            "📋 <b>Управление записями</b>\nВыберите, что хотите посмотреть:",
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise e


async def show_bookings_list(callback: types.CallbackQuery, target_date: date = None, title: str = ""):
    async with get_session() as session:
        stmt = (
            select(Booking, User, Service)
            .join(User, Booking.userID == User.userid)
            .join(Service, Booking.serviceID == Service.ServiceID)
        )

        if target_date:
            stmt = stmt.where(Booking.date == target_date)

        stmt = stmt.order_by(Booking.date, Booking.time)

        result = await session.execute(stmt)
        bookings = result.all()

    if not bookings:
        text = f"📭 <b>{title}</b>\n\nЗаписей нет."
    else:
        text = f"📋 <b>{title}</b>\n\n"
        for booking, user, service in bookings:
            time_str = str(booking.time)[:5]
            # Форматируем дату красиво (ГГГГ-ММ-ДД)
            date_str = booking.date.strftime("%d.%m.%Y")

            text += f"📅 <b>{date_str}</b> в <b>{time_str}</b>\n"
            text += f"🛠 Услуга: {service.ServiceName}\n"
            text += f"👤 Клиент: {user.name} ({user.phone})\n"
            text += f"⚙️ Статус: {booking.status}\n"
            text += "-------------------\n"

    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Назад к меню записей", callback_data="admin_view_bookings")

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


# 2. Записи на сегодня
@router.callback_query(F.data == "bookings_today")
async def view_today(callback: types.CallbackQuery):
    today = date.today()
    await show_bookings_list(callback, target_date=today, title="Записи на СЕГОДНЯ")


# 3. Записи на завтра
@router.callback_query(F.data == "bookings_tomorrow")
async def view_tomorrow(callback: types.CallbackQuery):
    tomorrow = date.today() + timedelta(days=1)
    await show_bookings_list(callback, target_date=tomorrow, title="Записи на ЗАВТРА")


# 4. Все записи
@router.callback_query(F.data == "bookings_all")
async def view_all(callback: types.CallbackQuery):
    await show_bookings_list(callback, target_date=None, title="Все записи")