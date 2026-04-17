FROM python:3.14-rc-alpine

WORKDIR /app

RUN apk update && apk add postgresql-dev gcc python3-dev musl-dev && \
    pip install --no-cache-dir psycopg2

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

COPY . .

ENTRYPOINT ["python", "./Server.py"]
