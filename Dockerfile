FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md ./
RUN pip install --upgrade pip && pip install .

COPY app ./app

RUN mkdir -p /app/data
ENV DATABASE_PATH=/app/data/shop.db

EXPOSE 8080
CMD ["python", "-m", "app.main"]
