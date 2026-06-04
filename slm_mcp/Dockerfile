FROM python:3.12-slim

# Install system dependencies for CCXT and data processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy uv binary for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install dependencies using uv with persistent cache mount
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system -r requirements.txt

# Copy source code and core logic
COPY . .

# Port for the MCP server over SSE (FastMCP default)
EXPOSE 8080

# Command to run the application using the python entrypoint
# The server logic now handles uvicorn and host binding explicitly
CMD ["python", "server.py"]
