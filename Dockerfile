FROM python:3.11-slim

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir aiogram==3.22.0 "pydantic>=2.4.1,<2.12" pydantic-settings==2.1.0 sqlalchemy aiomysql greenlet cryptography

CMD ["python", "start1.py"]