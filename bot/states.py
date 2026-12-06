from aiogram.fsm.state import State, StatesGroup

class AddService(StatesGroup):
    name = State()
    price = State()
    duration = State()

class EditService(StatesGroup):
    value = State()

class ScheduleStates(StatesGroup):
    start_time = State()
    end_time = State()

class BookingStates(StatesGroup):
    service_id = State()
    date = State()
    time = State()
    name = State()
    phone = State()