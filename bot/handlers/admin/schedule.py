from aiogram import Router, types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from datetime import datetime
from sqlalchemy import select

from bot.database import get_session, Schedule
from bot.states import ScheduleStates

router = Router(name="admin_schedule")


@router.callback_query(F.data == "admin_schedule")
async def schedule_menu(callback: types.CallbackQuery):
    builder = InlineKeyboardBuilder()
    days = [
        ("Пн", 1), ("Вт", 2), ("Ср", 3), ("Чт", 4),
        ("Пт", 5), ("Сб", 6), ("Вс", 7)
    ]

    for name, num in days:
        builder.button(text=name, callback_data=f"day_schedule_{num}")

    builder.button(text="🔙 Назад", callback_data="admin_main_menu")
    builder.adjust(4, 3, 1)

    await callback.message.edit_text(
        "🗓 <b>Настройка расписания</b>\nВыберите день недели:",
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("day_schedule_"))
async def show_day_info(callback: types.CallbackQuery):
    day_num = int(callback.data.split("_")[-1])

    async with get_session() as session:
        result = await session.execute(select(Schedule).where(Schedule.DayOfWeek == day_num))
        schedule_entry = result.scalars().first()

    if schedule_entry:
        start_str = str(schedule_entry.StartTime)[:5]
        end_str = str(schedule_entry.EndTime)[:5]
        text = f"🗓 В этот день вы работаете с <b>{start_str}</b> до <b>{end_str}</b>."
    else:
        text = "🚫 В этот день у вас выходной (или время еще не настроено)."

    builder = InlineKeyboardBuilder()
    builder.button(text="⚙️ Изменить время", callback_data=f"edit_time_{day_num}")
    builder.button(text="🔙 Назад к дням", callback_data="admin_schedule")
    builder.adjust(1)

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edit_time_"))
async def ask_start_time(callback: types.CallbackQuery, state: FSMContext):
    day_num = int(callback.data.split("_")[-1])

    await state.update_data(day_num=day_num)
    await state.set_state(ScheduleStates.start_time)

    await callback.message.edit_text(
        "Введите время <b>начала</b> работы в формате ЧЧ:ММ (например, 09:00):",
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(ScheduleStates.start_time)
async def process_start_time(message: types.Message, state: FSMContext):
    try:
        time_obj = datetime.strptime(message.text, "%H:%M").time()
    except ValueError:
        await message.answer("❌ Ошибка формата! Введите строго в формате ЧЧ:ММ (например, 09:00):")
        return

    await state.update_data(start_time=time_obj)
    await state.set_state(ScheduleStates.end_time)

    await message.answer("Отлично. Теперь введите время <b>окончания</b> работы (например, 18:00):", parse_mode="HTML")


@router.message(ScheduleStates.end_time)
async def process_end_time(message: types.Message, state: FSMContext):
    try:
        time_obj = datetime.strptime(message.text, "%H:%M").time()
    except ValueError:
        await message.answer("❌ Ошибка формата! Введите строго в формате ЧЧ:ММ (например, 18:00):")
        return

    data = await state.get_data()
    day_num = data['day_num']
    start_time = data['start_time']

    async with get_session() as session:
        result = await session.execute(select(Schedule).where(Schedule.DayOfWeek == day_num))
        schedule_entry = result.scalars().first()

        if schedule_entry:
            schedule_entry.StartTime = start_time
            schedule_entry.EndTime = time_obj
        else:
            new_schedule = Schedule(
                DayOfWeek=day_num,
                StartTime=start_time,
                EndTime=time_obj
            )
            session.add(new_schedule)

        await session.commit()

    await message.answer(f"✅ Расписание сохранено!\nС {start_time.strftime('%H:%M')} до {time_obj.strftime('%H:%M')}")
    await state.clear()