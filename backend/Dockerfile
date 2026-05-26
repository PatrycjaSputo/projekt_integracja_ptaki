FROM python:3.11-slim

# Copy the 'uv' binary from the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy dependency configuration files
COPY pyproject.toml uv.lock ./

# Install packages globally in the container using uv
RUN uv sync --frozen --no-install-project --no-dev

# Copy the rest of the backend files
COPY . .

# Start the FastAPI server using Uvicorn
CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]