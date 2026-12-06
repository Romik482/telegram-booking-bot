from aiogram import Router, types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from bot.states import AddService, EditService
from bot.states import AddService
from bot.database import get_session, Service

router = Router(name="admin_services")


@router.callback_query(F.data == "admin_services_menu")
async def services_menu(callback: types.CallbackQuery):
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить услугу", callback_data="admin_add_service")
    builder.button(text="📝 Список услуг", callback_data="admin_list_services")
    builder.button(text="✏️ Изменить услугу", callback_data="admin_edit_services")
    builder.button(text="🗑 Удалить услугу", callback_data="admin_delete_services")
    builder.button(text="🔙 Назад", callback_data="admin_main_menu")
    builder.adjust(1)

    await callback.message.edit_text(
        "🛠 <b>Управление услугами</b>\nВыберите действие:",
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "admin_add_service")
async def start_add_service(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(AddService.name)
    await callback.message.answer("Введите название услуги (например: Стрижка):")
    await callback.answer()


@router.message(AddService.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(AddService.price)
    await message.answer("Отлично. Теперь введите цену (только число, например: 1500):")


@router.message(AddService.price)
async def process_price(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Ошибка. Пожалуйста, введите число!")
        return

    await state.update_data(price=float(message.text))
    await state.set_state(AddService.duration)
    await message.answer("И последнее — длительность в минутах (например: 60):")


@router.message(AddService.duration)
async def process_duration(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Ошибка. Введите число!")
        return

    await state.update_data(duration=int(message.text))
    data = await state.get_data()

    async with get_session() as session:
        new_service = Service(
            ServiceName=data['name'],
            price=data['price'],
            duration=data['duration']
        )
        session.add(new_service)
        await session.commit()

    await message.answer(f"✅ Услуга «{data['name']}» за {data['price']}₽ успешно добавлена!")
    await state.clear()


@router.callback_query(F.data == "admin_list_services")
async def list_services(callback: types.CallbackQuery):
    async with get_session() as session:
        result = await session.execute(select(Service))
        services = result.scalars().all()

    if not services:
        text = "📭 Список услуг пока пуст. Добавьте первую услугу!"
    else:
        text = "📝 <b>Ваши услуги:</b>\n\n"
        for s in services:
            text += f"🆔 <code>{s.ServiceID}</code> | <b>{s.ServiceName}</b>\n"
            text += f"💰 Цена: {s.price}₽ | ⏱ Время: {s.duration} мин.\n"
            text += "-------------------\n"

    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Назад", callback_data="admin_services_menu")

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "admin_delete_services")
async def delete_service_menu(callback: types.CallbackQuery):
    async with get_session() as session:
        result = await session.execute(select(Service))
        services = result.scalars().all()

    if not services:
        await callback.message.edit_text("Список услуг пуст!")
        await callback.answer()
        return

    builder = InlineKeyboardBuilder()
    for s in services:
        builder.button(text=f"🗑 {s.ServiceName}", callback_data=f"del_service_{s.ServiceID}")

    builder.button(text="🔙 Назад", callback_data="admin_services_menu")
    builder.adjust(1)

    await callback.message.edit_text(
        "Выберите услугу, которую хотите удалить:",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("del_service_"))
async def confirm_delete_service(callback: types.CallbackQuery):
    service_id = int(callback.data.split("_")[-1])

    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, удалить", callback_data=f"confirm_del_{service_id}")
    builder.button(text="❌ Отмена", callback_data="admin_services_menu")
    builder.adjust(2)

    await callback.message.edit_text(
        "Вы уверены, что хотите удалить эту услугу? Это действие нельзя отменить.",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_del_"))
async def execute_delete_service(callback: types.CallbackQuery):
    service_id = int(callback.data.split("_")[-1])

    async with get_session() as session:
        service = await session.get(Service, service_id)

        if service:
            await session.delete(service)
            await session.commit()

    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 В меню услуг", callback_data="admin_services_menu")

    await callback.message.edit_text(
        "✅ Услуга успешно удалена из базы данных!",
        reply_markup=builder.as_markup()
    )
    await callback.answer("Удалено")

@router.callback_query(F.data == "admin_edit_services")
async def service_edit_menu(callback: types.CallbackQuery):
    async with get_session() as session:
        result = await session.execute(select(Service))
        services = result.scalars().all()

    if not services:
        await callback.message.edit_text("Список услуг пуст!")
        await callback.answer()
        return

    builder = InlineKeyboardBuilder()
    for s in services:
        # ИСПРАВЛЕНО: edit_service вместо del_service и иконка карандаша
        builder.button(text=f"✏️ {s.ServiceName}", callback_data=f"edit_service_{s.ServiceID}")

    builder.button(text="🔙 Назад", callback_data="admin_services_menu")
    builder.adjust(1)

    await callback.message.edit_text(
        "Выберите услугу, которую хотите изменить:",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edit_service_"))
async def choose_edit_field(callback: types.CallbackQuery):
    service_id = int(callback.data.split("_")[-1])

    builder = InlineKeyboardBuilder()
    builder.button(text="Название", callback_data=f"edit_field_name_{service_id}")
    builder.button(text="Цена", callback_data=f"edit_field_price_{service_id}")
    builder.button(text="Длительность", callback_data=f"edit_field_duration_{service_id}")
    builder.button(text="🔙 Назад", callback_data="admin_edit_services") # Возврат к списку услуг
    builder.adjust(3, 1)

    await callback.message.edit_text(
        "Что именно вы хотите изменить в этой услуге?",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edit_field_"))
async def start_edit_field(callback: types.CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")


    field = parts[2]
    service_id = int(parts[-1])

    await state.update_data(field=field, service_id=service_id)
    await state.set_state(EditService.value)

    field_names = {
        "name": "название",
        "price": "цену (в рублях)",
        "duration": "длительность (в минутах)"
    }

    await callback.message.edit_text(
        f"Введите новое {field_names[field]} для этой услуги:"
    )
    await callback.answer()


@router.message(EditService.value)
async def process_edit_value(message: types.Message, state: FSMContext):
    # Достаем данные из памяти FSM
    data = await state.get_data()
    field = data['field']
    service_id = data['service_id']
    new_value = message.text

    if field in ["price", "duration"]:
        if not new_value.isdigit():
            await message.answer("Ошибка! Пожалуйста, введите число (без букв и символов):")
            return

    if field == "price":
        db_value = float(new_value)
    elif field == "duration":
        db_value = int(new_value)
    else:
        db_value = new_value

    async with get_session() as session:
        service = await session.get(Service, service_id)

        if service:
            if field == "name":
                service.ServiceName = db_value
            elif field == "price":
                service.price = db_value
            elif field == "duration":
                service.duration = db_value

            await session.commit()

    await message.answer(f"✅ Услуга успешно обновлена! Новое значение: {new_value}")

    await state.clear()

