import asyncio
from datetime import date, time
from typing import AsyncGenerator
from contextlib import asynccontextmanager
from sqlalchemy import BigInteger, ForeignKey, String, Date, Time, Integer, Numeric
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from bot.config import Settings

# Загружаем настройки
settings = Settings()

# 1. Создаем асинхронный движок для MySQL
engine = create_async_engine(settings.db.url, echo=True)

# 2. Фабрика сессий
async_session = async_sessionmaker(engine, expire_on_commit=False)

# 3. Базовый класс
class Base(DeclarativeBase):
    pass


# ==========================================
# МОДЕЛИ БАЗЫ ДАННЫХ
# ==========================================

class User(Base):
    __tablename__ = "users"

    userid: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegramid: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    surname: Mapped[str] = mapped_column(String(50), nullable=True)  # <--- ДОБАВЬ nullable=True
    name: Mapped[str] = mapped_column(String(50))
    phone: Mapped[str] = mapped_column(String(20))
    mail: Mapped[str] = mapped_column(String(50), nullable=True)


class Service(Base):
    __tablename__ = "service"

    ServiceID: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ServiceName: Mapped[str] = mapped_column(String(100))
    price: Mapped[float] = mapped_column(Numeric(10, 2))
    duration: Mapped[int] = mapped_column(Integer)


class Booking(Base):
    __tablename__ = "bookings"

    BookID: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    userID: Mapped[int] = mapped_column(ForeignKey("users.userid"))
    serviceID: Mapped[int] = mapped_column(ForeignKey("service.ServiceID"))
    date: Mapped[date] = mapped_column(Date)
    time: Mapped[time] = mapped_column(Time)
    status: Mapped[str] = mapped_column(String(20), default="active")


# ВОТ ОНА - НОВАЯ ТАБЛИЦА РАСПИСАНИЯ
class Schedule(Base):
    __tablename__ = "schedules"

    SchedulesID: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    DayOfWeek: Mapped[int] = mapped_column(Integer) # День недели (1-7)
    StartTime: Mapped[time] = mapped_column(Time)
    EndTime: Mapped[time] = mapped_column(Time)


# ==========================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==========================================

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Проверка базы данных пройдена! Все 4 таблицы синхронизированы.")

@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session


async def main():
    await init_db()
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())