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

# The application imports these repository-level packages at runtime. Keep the
# image self-contained; Compose mounts them over the same paths for development.
COPY genai/ /app/genai/
COPY ml/ /app/ml/
COPY database/ /app/database/

COPY backend/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Expose FastAPI port
EXPOSE 8000

# Start server (use --no-reload in production)
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

