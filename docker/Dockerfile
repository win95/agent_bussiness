# Dockerfile - hotel-ai-app (FastAPI + LangGraph AI Workflow System + React Frontend)
# Multi-stage build: Node.js frontend build + Python backend

# Stage 1: Node.js - Build Frontend
FROM node:18-alpine AS frontend-build
WORKDIR /app/frontend

# Copy frontend package files
COPY frontend/package*.json ./

# Install frontend dependencies
RUN npm ci --only=production

# Copy frontend source code
COPY frontend/ ./

# Build the frontend
RUN npm run build

# Stage 2: Python base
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

# Stage 3: Python - Install Backend Dependencies
FROM base AS deps
WORKDIR /app
COPY ai-pms-app/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Final stage
FROM base AS final
WORKDIR /app

# Copy installed Python packages from deps stage
COPY --from=deps /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin

# Copy backend application code with correct ownership
COPY --chown=appuser:appuser ai-pms-app /app

# Copy built frontend from frontend-build stage
COPY --from=frontend-build --chown=appuser:appuser /app/frontend/dist /app/frontend/dist

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Production: multi-worker
# Development: override with --reload via docker-compose
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]