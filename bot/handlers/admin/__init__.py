from aiogram import Router
from . import menu, services, schedule, bookings

admin_router = Router()

admin_router.include_routers(
    menu.router,
    services.router,
    schedule.router,
    bookings.router
)