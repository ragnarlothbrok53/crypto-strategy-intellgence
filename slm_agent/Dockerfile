FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy uv binary for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install dependencies using uv with cache mount for instant rebuilds
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system -r requirements.txt

# Copy source code and other necessary files
COPY . .

# Environment variables
ENV PYTHONUNBUFFERED=1

# Command to run the agent
CMD ["python", "agent.py"]
