# Meal planner - small Django app that runs on a free 512 MB instance.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

EXPOSE 8000

# Migrate, seed the demo data (idempotent), then serve. Render passes PORT.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py seed_demo && gunicorn mealplanner.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --threads 4 --timeout 60 --access-logfile -"]
