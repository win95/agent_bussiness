# Dockerfile - hotel-ai-app (FastAPI + LangGraph AI Workflow System)
# Multi-stage build for production security and performance

FROM python:3.12-slim AS base

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser

# Stage: Install dependencies (cached layer)
FROM base AS deps
WORKDIR /app
COPY hotel-ai-app/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Final stage
FROM base AS final
WORKDIR /app

# Copy installed packages from deps stage
COPY --from=deps /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin

# Copy application code with correct ownership
COPY --chown=appuser:appuser hotel-ai-app/app /app/app

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Production: multi-worker
# Development: override with --reload via docker-compose
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]