# ---------------------------------------------------------
# Dockerfile - innovoprism-demo-app
# ---------------------------------------------------------
FROM python:3.12-slim

# Prevent Python from writing .pyc files & buffering stdout
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY app.py .

# Default version label - overridden at build time with --build-arg
ARG APP_VERSION=v1
ENV APP_VERSION=${APP_VERSION}

EXPOSE 5000

# Simple healthcheck for local docker run / docker-compose usage
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

# Run with gunicorn for production-style serving
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
