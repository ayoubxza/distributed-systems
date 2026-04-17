FROM python:3.13-alpine3.20

WORKDIR /app


COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app


ENTRYPOINT ["python", "./main.py"]