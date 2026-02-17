# Docker file with uv implementaion
# syntax=docker/dockerfile:1
FROM python:3.12-slim

# Prevent Python from buffering stdout/stderr (important for logs)
ENV PYTHONUNBUFFERED=1

# Prevent Python from writing .pyc files
ENV PYTHONDONTWRITEBYTECODE=1

# Install system dependencies required for audio / webrtc / native builds
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    build-essential \
    ca-certificates \
    ffmpeg \
    libsndfile1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/home/appuser" \
    --shell "/sbin/nologin" \
    --uid "${UID}" \
    appuser

# Set working directory
WORKDIR /home/appuser

# --------------------------------------------------------------------
# Install uv (as root)
# --------------------------------------------------------------------
USER root
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Switch back to non-root user
USER appuser

# Ensure uv-created virtualenv binaries are visible
ENV PATH="/home/appuser/.venv/bin:$PATH"

# --------------------------------------------------------------------
# Copy dependency definition files first (for Docker cache efficiency)
# --------------------------------------------------------------------
COPY --chown=appuser:appuser pyproject.toml uv.lock ./

# Install Python dependencies using uv
# --no-dev   → skip development dependencies
# --frozen   → enforce uv.lock, do not modify it
RUN uv sync --no-dev --frozen

# --------------------------------------------------------------------
# Copy application code
# --------------------------------------------------------------------
COPY --chown=appuser:appuser . .

# Download models at build time
RUN uv run agent_session.py download-files

# Expose application port
EXPOSE 8000

# Healthcheck
HEALTHCHECK CMD curl --fail http://localhost:8000/health || exit 1

# Default command (can be overridden in docker-compose)
CMD ["python", "server_run.py"]