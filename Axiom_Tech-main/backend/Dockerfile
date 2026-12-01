FROM python:3.13-slim

WORKDIR /app

# Install OS-level build deps (psycopg2 binary wheels don't need libpq-dev)
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies first (layer-cached)
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source
COPY backend/ .

# Expose FastAPI port
EXPOSE 8000

# Start server (use --no-reload in production)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

