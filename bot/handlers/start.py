from aiogram import Router, types, F, Bot
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from datetime import datetime, date, timedelta

from bot.states import BookingStates
from bot.database import get_session, Service, Schedule, Booking, User
from bot.config import Settings

router = Router(name="client_start")
settings = Settings()


async def save_booking(event: types.Message | types.CallbackQuery, state: FSMContext, user: User, bot: Bot):
    data = await state.get_data()
    booking_date = datetime.strptime(data['booking_date'], "%Y-%m-%d").date()
    booking_time = datetime.strptime(data['booking_time'], "%H:%M").time()

    async with get_session() as session:
        new_booking = Booking(
            userID=user.userid,
            serviceID=data['service_id'],
            date=booking_date,
            time=booking_time,
            status="active"
        )
        session.add(new_booking)
        await session.commit()

    text = f"✅ Вы успешно записаны!\nДата: {data['booking_date']}\nВремя: {data['booking_time']}"

    if isinstance(event, types.CallbackQuery):
        await event.message.edit_text(text)
    else:
        await event.answer(text)

    admin_id = settings.bot.admin_ids[0]
    await bot.send_message(
        admin_id,
        f"🔔 <b>Новая запись!</b>\nКлиент: {user.name}\nТелефон: {user.phone}\nДата: {data['booking_date']}\nВремя: {data['booking_time']}",
        parse_mode="HTML"
    )
    await state.clear()


@router.message(Command("start"))
async def client_start(message: types.Message):
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Записаться", callback_data="client_book")
    builder.button(text="📋 Мои записи", callback_data="client_my_bookings")
    builder.button(text="📞 Контакты/О нас", callback_data="client_contacts")
    builder.adjust(1)

    await message.answer(
        "👋 Привет! Я бот для записи на услуги.\n\nЗдесь ты можешь выбрать услугу и забронировать время.",
        reply_markup=builder.as_markup()
    )

@router.callback_query(F.data == "client_book")
async def client_book(callback: types.CallbackQuery):
    async with get_session() as session:
        result = await session.execute(select(Service))
        services = result.scalars().all()

    if not services:
        await callback.message.answer("Извините, пока нет доступных услуг.")
        await callback.answer()
        return

    builder = InlineKeyboardBuilder()
    for s in services:
        builder.button(
            text=f"{s.ServiceName} — {s.price}₽",
            callback_data=f"client_service_{s.ServiceID}"
        )

    builder.button(text="🔙 Назад", callback_data="client_main_menu")
    builder.adjust(1)

    await callback.message.edit_text(
        "Выберите услугу, на которую хотите записаться:",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("client_service_"))
async def client_choose_date(callback: types.CallbackQuery, state: FSMContext):
    service_id = int(callback.data.split("_")[-1])

    await state.update_data(service_id=service_id)
    await state.set_state(BookingStates.date)

    builder = InlineKeyboardBuilder()
    today = date.today()

    for i in range(7):
        target_date = today + timedelta(days=i)
        text_date = target_date.strftime("%d.%m")
        builder.button(text=text_date, callback_data=f"client_date_{target_date.strftime('%Y-%m-%d')}")

    builder.button(text="🔙 Назад", callback_data="client_book")
    builder.adjust(3, 2, 2, 1)

    await callback.message.edit_text(
        "📅 На какую дату хотите записаться?",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("client_date_"))
async def client_choose_time(callback: types.CallbackQuery, state: FSMContext):
    date_str = callback.data.split("_")[-1]
    booking_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    await state.update_data(booking_date=date_str)

    weekday = booking_date.isoweekday()

    async with get_session() as session:
        sched_result = await session.execute(select(Schedule).where(Schedule.DayOfWeek == weekday))
        schedule = sched_result.scalars().first()

        if not schedule:
            back_builder = InlineKeyboardBuilder()
            back_builder.button(text="🔙 Назад", callback_data="client_book")
            await callback.message.edit_text(
                "🚫 В этот день мы не работаем. Пожалуйста, выберите другую дату.",
                reply_markup=back_builder.as_markup()
            )
            await callback.answer()
            return

        book_result = await session.execute(
            select(Booking.time).where(
                Booking.date == booking_date,
                Booking.status == "active"
            )
        )
        occupied_times = book_result.scalars().all()

    start_dt = datetime.combine(booking_date, schedule.StartTime)
    end_dt = datetime.combine(booking_date, schedule.EndTime)

    builder = InlineKeyboardBuilder()
    current_dt = start_dt

    while current_dt < end_dt:
        current_time = current_dt.time()

        if current_time not in occupied_times:
            time_text = current_time.strftime("%H:%M")
            builder.button(text=time_text, callback_data=f"client_time_{time_text}")

        current_dt += timedelta(hours=1)

    if builder.as_markup().inline_keyboard:
        user_data = await state.get_data()
        service_id = user_data.get('service_id')
        builder.button(text="🔙 Назад к датам", callback_data=f"client_service_{service_id}")
        builder.adjust(3, 3, 2, 1)

        await callback.message.edit_text(
            f"📅 Свободное время на <b>{booking_date.strftime('%d.%m')}</b>:",
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )
    else:
        back_builder = InlineKeyboardBuilder()
        back_builder.button(text="🔙 Назад", callback_data="client_book")
        await callback.message.edit_text(
            "😔 На этот день свободных мест нет. Выберите другую дату.",
            reply_markup=back_builder.as_markup()
        )

    await callback.answer()


@router.callback_query(F.data.startswith("client_time_"))
async def client_process_time(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    time_str = callback.data.split("_")[-1]
    await state.update_data(booking_time=time_str)

    async with get_session() as session:
        result = await session.execute(select(User).where(User.telegramid == callback.from_user.id))
        user = result.scalars().first()

    if user:
        await save_booking(callback, state, user, bot)
    else:
        await state.set_state(BookingStates.name)
        await callback.message.edit_text("Давайте познакомимся! Как вас зовут?")

    await callback.answer()


@router.message(BookingStates.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(client_name=message.text)
    await state.set_state(BookingStates.phone)
    await message.answer("Приятно познакомиться! Теперь отправьте ваш номер телефона:")

@router.message(BookingStates.phone)
async def process_phone(message: types.Message, state: FSMContext, bot: Bot):
    await state.update_data(client_phone=message.text)
    data = await state.get_data()

    async with get_session() as session:
        new_user = User(
            telegramid=message.from_user.id,
            name=data['client_name'],
            surname="",
            phone=data['client_phone']
        )
        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)

    await save_booking(message, state, new_user, bot)

@router.callback_query(F.data == "client_my_bookings")
async def client_my_bookings(callback: types.CallbackQuery):
    tg_id = callback.from_user.id

    async with get_session() as session:
        user_res = await session.execute(select(User).where(User.telegramid == tg_id))
        user = user_res.scalars().first()
        if not user:
            await callback.answer("У вас пока нет записей.", show_alert=True)
            return

        stmt = (
            select(Booking, Service)
            .join(Service, Booking.serviceID == Service.ServiceID)
            .where(Booking.userID == user.userid, Booking.status == "active")
            .order_by(Booking.date, Booking.time)
        )
        result = await session.execute(stmt)
        bookings = result.all()

    if not bookings:
        builder = InlineKeyboardBuilder()
        builder.button(text="🔙 В главное меню", callback_data="client_main_menu")
        await callback.message.edit_text(
            "📭 У вас нет активных записей.",
            reply_markup=builder.as_markup()
        )
        await callback.answer()
        return

    text = "📋 <b>Ваши активные записи:</b>\n\n"
    builder = InlineKeyboardBuilder()

    for booking, service in bookings:
        time_str = str(booking.time)[:5]
        date_str = booking.date.strftime("%d.%m.%Y")

        text += f"🛠 <b>{service.ServiceName}</b>\n"
        text += f"📅 {date_str} в {time_str}\n"
        text += "-------------------\n"

        builder.button(
            text=f"❌ Отменить: {service.ServiceName} ({date_str})",
            callback_data=f"client_cancel_{booking.BookID}"
        )

    builder.button(text="🔙 В главное меню", callback_data="client_main_menu")
    builder.adjust(1)

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("client_cancel_"))
async def client_cancel(callback: types.CallbackQuery):
    booking_id = int(callback.data.split("_")[-1])

    async with get_session() as session:
        booking = await session.get(Booking, booking_id)

        if not booking:
            await callback.answer("Запись не найдена.", show_alert=True)
            return

        user_res = await session.execute(select(User).where(User.telegramid == callback.from_user.id))
        user = user_res.scalars().first()

        if not user or booking.userID != user.userid:
            await callback.answer("Вы не можете отменить чужую запись.", show_alert=True)
            return

        booking.status = "cancelled"
        await session.commit()

    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 В главное меню", callback_data="client_main_menu")

    await callback.message.edit_text(
        "✅ Запись успешно отменена. Время освобождено.",
        reply_markup=builder.as_markup()
    )
    await callback.answer()



@router.callback_query(F.data == "client_main_menu")
async def back_to_main(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()

    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Записаться", callback_data="client_book")
    builder.button(text="📋 Мои записи", callback_data="client_my_bookings")
    builder.button(text="📞 Контакты/О нас", callback_data="client_contacts")
    builder.adjust(1)

    await callback.message.edit_text(
        "👋 Главное меню. Выберите действие:",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.message(Command("cancel"))
async def cancel_handler(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        return

    await state.clear()

    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Записаться", callback_data="client_book")
    builder.button(text="📋 Мои записи", callback_data="client_my_bookings")
    builder.button(text="📞 Контакты/О нас", callback_data="client_contacts")
    builder.adjust(1)

    await message.answer(
        "❌ Действие отменено. Вы вернулись в главное меню.",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data == "client_contacts")
async def client_contacts(callback: types.CallbackQuery):
    text = (
        "📞 <b>Наши контакты и информация:</b>\n\n"
        "📍 Адрес:\n"
        "📱 Телефон: \n"
        "👨‍💻 Связь со мной: @Rtgdruk\n\n"
        "Ждем вас!"
    )

    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 В главное меню", callback_data="client_main_menu")

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()

