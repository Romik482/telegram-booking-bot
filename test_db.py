import asyncio
from bot.database import get_session, Service
from sqlalchemy import select

async def test():
    # 1. Выведем все услуги
    async with get_session() as session:
        result = await session.execute(select(Service))
        services = result.scalars().all()
        for s in services:
            print(f"ID: {s.ServiceID}, Имя: {s.ServiceName}, Цена: {s.price}")

    # 2. Попробуем изменить цену первой услуги напрямую в БД
    async with get_session() as session:
        service = await session.get(Service, 1) # Берем услугу с ID 1
        if service:
            service.price = 9999
            await session.commit()
            print("Цена изменена на 9999!")

if __name__ == "__main__":
    asyncio.run(test())