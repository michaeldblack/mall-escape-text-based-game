FROM python:3.12-slim

WORKDIR /app

# Install system dependencies needed by psycopg2 if wheels fall back
RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Run with 1 worker + 4 threads so in-memory ROOMS/SPELLS catalogs stay loaded across requests
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "--access-logfile", "-", "app:app"]